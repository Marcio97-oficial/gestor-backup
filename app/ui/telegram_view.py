from __future__ import annotations

import customtkinter as ctk


class TelegramView(ctk.CTkFrame):
    def __init__(self, master, controller) -> None:
        super().__init__(master, fg_color="transparent")
        self.controller = controller
        self.vars: dict[str, ctk.Variable] = {
            "telegram_ativo": ctk.BooleanVar(value=False),
            "telegram_token": ctk.StringVar(),
            "telegram_chat_id": ctk.StringVar(),
        }
        self.feedback = None
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(self, text="Alertas Telegram", font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(12, 8)
        )

        ctk.CTkCheckBox(
            self,
            text="Ativar alertas por Telegram",
            variable=self.vars["telegram_ativo"],
        ).grid(row=1, column=0, columnspan=2, sticky="w", padx=12, pady=8)

        ctk.CTkLabel(self, text="Token do Bot").grid(row=2, column=0, sticky="w", padx=12, pady=8)
        ctk.CTkEntry(self, textvariable=self.vars["telegram_token"], width=680).grid(
            row=2, column=1, sticky="ew", padx=12, pady=8
        )
        ctk.CTkLabel(self, text="Chat ID").grid(row=3, column=0, sticky="w", padx=12, pady=8)
        ctk.CTkEntry(self, textvariable=self.vars["telegram_chat_id"], width=680).grid(
            row=3, column=1, sticky="ew", padx=12, pady=8
        )

        action_bar = ctk.CTkFrame(self, fg_color="transparent")
        action_bar.grid(row=4, column=0, columnspan=2, sticky="w", padx=12, pady=(16, 8))
        ctk.CTkButton(action_bar, text="Salvar Telegram", command=self._save, width=170).grid(
            row=0, column=0, padx=6, pady=6
        )
        ctk.CTkButton(action_bar, text="Enviar Mensagem de Teste", command=self.controller.send_test_telegram, width=210).grid(
            row=0, column=1, padx=6, pady=6
        )

        self.feedback = ctk.CTkLabel(self, text="", justify="left")
        self.feedback.grid(row=5, column=0, columnspan=2, sticky="w", padx=12, pady=(8, 12))

    def get_payload(self) -> dict:
        return {
            "telegram_ativo": 1 if bool(self.vars["telegram_ativo"].get()) else 0,
            "telegram_token": self.vars["telegram_token"].get().strip(),
            "telegram_chat_id": self.vars["telegram_chat_id"].get().strip(),
        }

    def set_values(self, config: dict) -> None:
        self.vars["telegram_ativo"].set(bool(config.get("telegram_ativo", 0)))
        self.vars["telegram_token"].set(config.get("telegram_token", ""))
        self.vars["telegram_chat_id"].set(config.get("telegram_chat_id", ""))

    def set_feedback(self, text: str, success: bool = True) -> None:
        if self.feedback is not None:
            self.feedback.configure(text=text, text_color=("#14532D" if success else "#B91C1C"))

    def _save(self) -> None:
        self.controller.save_telegram(self.get_payload())
