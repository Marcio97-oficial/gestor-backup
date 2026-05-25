from __future__ import annotations

import customtkinter as ctk
from tkinter import ttk

from app.utils.helpers import format_datetime, format_duration


class HistoryView(ctk.CTkFrame):
    def __init__(self, master, controller) -> None:
        super().__init__(master, fg_color="transparent")
        self.controller = controller
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(self, text="Histórico", font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=12, pady=(12, 8)
        )
        self.table = ttk.Treeview(
            self,
            columns=("tipo", "inicio", "fim", "duracao", "status", "copiados", "falhas", "log"),
            show="headings",
            height=18,
        )
        headings = [
            ("tipo", "Tipo", 90),
            ("inicio", "Início", 140),
            ("fim", "Fim", 140),
            ("duracao", "Duração", 100),
            ("status", "Status", 120),
            ("copiados", "Copiados", 90),
            ("falhas", "Falhas", 90),
            ("log", "Log", 400),
        ]
        for column, label, width in headings:
            self.table.heading(column, text=label)
            self.table.column(column, width=width, anchor="w")
        self.table.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

    def refresh(self, rows: list[dict]) -> None:
        for item in self.table.get_children():
            self.table.delete(item)
        for row in rows:
            self.table.insert(
                "",
                "end",
                values=(
                    row.get("tipo_backup"),
                    format_datetime(row.get("data_inicio")),
                    format_datetime(row.get("data_fim")),
                    format_duration(row.get("duracao")),
                    row.get("status"),
                    row.get("arquivos_copiados", 0),
                    row.get("falhas", 0),
                    row.get("caminho_log"),
                ),
            )
