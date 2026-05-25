from __future__ import annotations

import customtkinter as ctk


class ScheduleView(ctk.CTkFrame):
    def __init__(self, master, controller) -> None:
        super().__init__(master, fg_color="transparent")
        self.controller = controller
        self.output = None
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(self, text="Agendamentos", font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=12, pady=(12, 8)
        )
        action_bar = ctk.CTkFrame(self, fg_color="transparent")
        action_bar.grid(row=1, column=0, sticky="w", padx=12, pady=(0, 8))
        for index, (text, command) in enumerate(
            [
                ("Criar / Atualizar Agendamentos", self.controller.create_schedules),
                ("Remover Agendamentos", self.controller.remove_schedules),
                ("Verificar Agendamentos", self.controller.check_schedules),
                ("Gerar .BAT", self.controller.generate_scripts_only),
            ]
        ):
            ctk.CTkButton(action_bar, text=text, command=command, width=210).grid(
                row=0, column=index, padx=6, pady=6
            )

        self.output = ctk.CTkTextbox(self, wrap="word")
        self.output.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 12))

    def set_output(self, text: str) -> None:
        if self.output is None:
            return
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)
        self.output.configure(state="disabled")
