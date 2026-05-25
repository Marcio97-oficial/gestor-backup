from __future__ import annotations

import customtkinter as ctk
from tkinter import ttk

from app.utils.constants import BACKUP_DAILY, BACKUP_WEEKLY
from app.utils.helpers import format_datetime


class ReportsView(ctk.CTkFrame):
    def __init__(self, master, controller) -> None:
        super().__init__(master, fg_color="transparent")
        self.controller = controller
        self.vars = {
            "date_start": ctk.StringVar(),
            "date_end": ctk.StringVar(),
            "backup_type": ctk.StringVar(value="TODOS"),
            "status": ctk.StringVar(value="TODOS"),
        }
        self.summary_labels: dict[str, ctk.CTkLabel] = {}
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        ctk.CTkLabel(self, text="Relatórios", font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=12, pady=(12, 8)
        )

        filters = ctk.CTkFrame(self, corner_radius=18)
        filters.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))
        for idx, (label, key) in enumerate(
            [
                ("Data Inicial (AAAA-MM-DD)", "date_start"),
                ("Data Final (AAAA-MM-DD)", "date_end"),
            ]
        ):
            ctk.CTkLabel(filters, text=label).grid(row=0, column=idx * 2, sticky="w", padx=12, pady=12)
            ctk.CTkEntry(filters, textvariable=self.vars[key], width=140).grid(
                row=0, column=(idx * 2) + 1, padx=6, pady=12
            )

        ctk.CTkLabel(filters, text="Tipo").grid(row=0, column=4, sticky="w", padx=12, pady=12)
        ctk.CTkOptionMenu(filters, variable=self.vars["backup_type"], values=["TODOS", BACKUP_DAILY, BACKUP_WEEKLY]).grid(
            row=0, column=5, padx=6, pady=12
        )
        ctk.CTkLabel(filters, text="Status").grid(row=0, column=6, sticky="w", padx=12, pady=12)
        ctk.CTkOptionMenu(filters, variable=self.vars["status"], values=["TODOS", "OK", "ATENCAO", "ERRO"]).grid(
            row=0, column=7, padx=6, pady=12
        )
        ctk.CTkButton(filters, text="Gerar Relatório", command=self._generate).grid(
            row=0, column=8, padx=12, pady=12
        )
        ctk.CTkButton(filters, text="Exportar CSV", command=self._export).grid(
            row=0, column=9, padx=(0, 12), pady=12
        )

        summary = ctk.CTkFrame(self, corner_radius=18)
        summary.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 8))
        for index, key in enumerate(
            [
                "total_execucoes",
                "total_sucessos",
                "total_falhas",
                "ultima_execucao",
                "tempo_medio_execucao",
            ]
        ):
            box = ctk.CTkFrame(summary)
            box.grid(row=0, column=index, padx=8, pady=12, sticky="nsew")
            ctk.CTkLabel(box, text=key.replace("_", " ").title()).pack(padx=12, pady=(12, 4))
            label = ctk.CTkLabel(box, text="-", font=ctk.CTkFont(size=18, weight="bold"))
            label.pack(padx=12, pady=(0, 12))
            self.summary_labels[key] = label

        self.table = ttk.Treeview(
            self,
            columns=("tipo", "inicio", "status", "copiados", "falhas", "duracao", "log"),
            show="headings",
            height=14,
        )
        for column, label, width in [
            ("tipo", "Tipo", 90),
            ("inicio", "Início", 140),
            ("status", "Status", 110),
            ("copiados", "Copiados", 80),
            ("falhas", "Falhas", 80),
            ("duracao", "Duração", 100),
            ("log", "Log", 520),
        ]:
            self.table.heading(column, text=label)
            self.table.column(column, width=width, anchor="w")
        self.table.grid(row=3, column=0, sticky="nsew", padx=12, pady=(0, 12))

    def refresh(self, report: dict) -> None:
        summary = report.get("summary", {})
        for key, label in self.summary_labels.items():
            value = summary.get(key, "-")
            if key == "ultima_execucao":
                value = format_datetime(value)
            label.configure(text=value)
        for item in self.table.get_children():
            self.table.delete(item)
        for row in report.get("rows", []):
            self.table.insert(
                "",
                "end",
                values=(
                    row.get("tipo_backup"),
                    format_datetime(row.get("data_inicio")),
                    row.get("status"),
                    row.get("arquivos_copiados"),
                    row.get("falhas"),
                    row.get("duracao"),
                    row.get("caminho_log"),
                ),
            )

    def get_filters(self) -> dict:
        return {key: variable.get().strip() for key, variable in self.vars.items()}

    def _generate(self) -> None:
        self.controller.generate_report(self.get_filters())

    def _export(self) -> None:
        self.controller.export_report(self.get_filters())
