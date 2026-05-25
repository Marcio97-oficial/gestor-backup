from __future__ import annotations

import customtkinter as ctk
from tkinter import ttk

from app.utils.helpers import format_datetime


class LogsView(ctk.CTkFrame):
    def __init__(self, master, controller) -> None:
        super().__init__(master, fg_color="transparent")
        self.controller = controller
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(self, text="Logs", font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=12, pady=(12, 8)
        )

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.grid(row=0, column=1, sticky="e", padx=12, pady=(12, 8))
        ctk.CTkButton(actions, text="Atualizar", command=self.controller.refresh_views).grid(
            row=0, column=0, padx=6
        )
        ctk.CTkButton(actions, text="Abrir Selecionado", command=self.open_selected).grid(
            row=0, column=1, padx=6
        )
        ctk.CTkButton(actions, text="Limpar Logs Antigos", command=self.controller.cleanup_logs).grid(
            row=0, column=2, padx=6
        )

        self.table = ttk.Treeview(
            self,
            columns=("nome", "alterado_em", "tamanho_kb", "caminho"),
            show="headings",
            height=18,
        )
        for column, label, width in [
            ("nome", "Arquivo", 220),
            ("alterado_em", "Alterado em", 150),
            ("tamanho_kb", "KB", 80),
            ("caminho", "Caminho", 560),
        ]:
            self.table.heading(column, text=label)
            self.table.column(column, width=width, anchor="w")
        self.table.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=12, pady=(0, 12))

    def refresh(self, logs: list[dict]) -> None:
        for item in self.table.get_children():
            self.table.delete(item)
        for log in logs:
            self.table.insert(
                "",
                "end",
                values=(
                    log.get("nome"),
                    format_datetime(log.get("alterado_em")),
                    log.get("tamanho_kb"),
                    log.get("caminho"),
                ),
            )

    def open_selected(self) -> None:
        selection = self.table.selection()
        if not selection:
            self.controller.notify_warning("Selecione um log para abrir.")
            return
        values = self.table.item(selection[0], "values")
        if values:
            self.controller.open_file_path(values[3])
