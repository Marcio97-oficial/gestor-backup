from __future__ import annotations

import customtkinter as ctk

from app.utils.helpers import format_datetime, format_duration, format_number


class BackupView(ctk.CTkFrame):
    def __init__(self, master, controller, backup_type: str, title: str, destination_key: str) -> None:
        super().__init__(master, fg_color="transparent")
        self.controller = controller
        self.backup_type = backup_type
        self.destination_key = destination_key
        self.labels: dict[str, ctk.CTkLabel] = {}
        self.title_text = title
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        card = ctk.CTkFrame(self, corner_radius=18)
        card.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(card, text=self.title_text, font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=18, pady=(16, 8)
        )
        ctk.CTkLabel(
            card,
            text="Execute manualmente, confira a configuração atual e acompanhe o último resultado.",
        ).grid(row=1, column=0, columnspan=2, sticky="w", padx=18, pady=(0, 16))

        for row, (label, key) in enumerate(
            [
                ("Origem", "origem"),
                ("Destino", "destino"),
                ("Última execução", "data_inicio"),
                ("Status", "status"),
                ("Arquivos copiados", "arquivos_copiados"),
                ("Arquivos ignorados", "arquivos_ignorados"),
                ("Falhas", "falhas"),
                ("Duração", "duracao"),
                ("Último log", "caminho_log"),
            ],
            start=2,
        ):
            ctk.CTkLabel(card, text=label).grid(row=row, column=0, sticky="w", padx=18, pady=8)
            value = ctk.CTkLabel(card, text="-", anchor="w", justify="left", wraplength=720)
            value.grid(row=row, column=1, sticky="ew", padx=18, pady=8)
            self.labels[key] = value

        action_bar = ctk.CTkFrame(card, fg_color="transparent")
        action_bar.grid(row=11, column=0, columnspan=2, sticky="w", padx=18, pady=(16, 18))
        for index, (text, command) in enumerate(
            [
                ("Executar Agora", lambda: self.controller.execute_backup(self.backup_type)),
                ("Abrir Último Log", lambda: self.controller.open_last_log(self.backup_type)),
                ("Enviar Status no Telegram", lambda: self.controller.send_status_telegram(self.backup_type)),
            ]
        ):
            ctk.CTkButton(action_bar, text=text, command=command, width=180).grid(
                row=0, column=index, padx=6, pady=6
            )

    def refresh(self, config: dict, execution: dict | None) -> None:
        self.labels["origem"].configure(text=config.get("origem", "-") or "-")
        self.labels["destino"].configure(text=config.get(self.destination_key, "-") or "-")
        if not execution:
            for key, label in self.labels.items():
                if key not in {"origem", "destino"}:
                    label.configure(text="-")
            return
        self.labels["data_inicio"].configure(text=format_datetime(execution.get("data_inicio")))
        self.labels["status"].configure(text=execution.get("status", "-"))
        self.labels["arquivos_copiados"].configure(text=format_number(execution.get("arquivos_copiados")))
        self.labels["arquivos_ignorados"].configure(text=format_number(execution.get("arquivos_ignorados")))
        self.labels["falhas"].configure(text=format_number(execution.get("falhas")))
        self.labels["duracao"].configure(text=format_duration(execution.get("duracao")))
        self.labels["caminho_log"].configure(text=execution.get("caminho_log", "-"))
