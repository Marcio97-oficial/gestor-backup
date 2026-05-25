from __future__ import annotations

import customtkinter as ctk

from app.utils.constants import WEEKDAY_OPTIONS


class SettingsView(ctk.CTkScrollableFrame):
    def __init__(self, master, controller) -> None:
        super().__init__(master, fg_color="transparent")
        self.controller = controller
        self.vars: dict[str, ctk.Variable] = {}
        self.feedback_label: ctk.CTkLabel | None = None
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(
            self,
            text="Configurações",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=12, pady=(12, 8))

        fields = [
            ("origem", "Origem (HD 1 / OneDrive SharePoint)", ctk.StringVar()),
            ("destino_diario", "Destino Diário (HD 2)", ctk.StringVar()),
            ("destino_semanal", "Destino Semanal (HD 3 / Dropbox)", ctk.StringVar()),
            ("horario_diario", "Horário Backup Diário", ctk.StringVar()),
            ("dia_semana", "Dia do Backup Semanal", ctk.StringVar()),
            ("horario_semanal", "Horário Backup Semanal", ctk.StringVar()),
            ("espaco_minimo_gb", "Espaço Mínimo Livre (GB)", ctk.StringVar()),
            ("pasta_logs", "Pasta de Logs", ctk.StringVar()),
            ("retencao_logs_dias", "Retenção de Logs (dias)", ctk.StringVar()),
        ]

        for row, (name, label, variable) in enumerate(fields, start=1):
            self.vars[name] = variable
            ctk.CTkLabel(self, text=label).grid(row=row, column=0, sticky="w", padx=12, pady=8)
            if name == "dia_semana":
                widget = ctk.CTkOptionMenu(self, variable=variable, values=WEEKDAY_OPTIONS)
            else:
                widget = ctk.CTkEntry(self, textvariable=variable, width=640)
            widget.grid(row=row, column=1, columnspan=2, sticky="ew", padx=12, pady=8)

        self.vars["modo_espelho"] = ctk.BooleanVar(value=False)
        self.vars["tema_aparencia"] = ctk.StringVar(value="System")

        ctk.CTkCheckBox(
            self,
            text="Modo Espelho (usa /MIR e pode remover arquivos do destino)",
            variable=self.vars["modo_espelho"],
        ).grid(row=10, column=0, columnspan=3, sticky="w", padx=12, pady=(16, 8))

        ctk.CTkLabel(self, text="Tema da Interface").grid(row=11, column=0, sticky="w", padx=12, pady=8)
        ctk.CTkOptionMenu(
            self,
            variable=self.vars["tema_aparencia"],
            values=["System", "Light", "Dark"],
            command=self.controller.change_theme,
        ).grid(row=11, column=1, sticky="w", padx=12, pady=8)

        action_bar = ctk.CTkFrame(self, fg_color="transparent")
        action_bar.grid(row=12, column=0, columnspan=3, sticky="ew", padx=12, pady=(16, 8))
        for index, (text, command) in enumerate(
            [
                ("Validar Caminhos", self._validate_paths),
                ("Salvar Configurações", self._save),
                ("Testar Permissões", self._test_permissions),
                ("Abrir Origem", lambda: self.controller.open_configured_folder("origem")),
                ("Abrir Destino Diário", lambda: self.controller.open_configured_folder("destino_diario")),
                ("Abrir Destino Semanal", lambda: self.controller.open_configured_folder("destino_semanal")),
                ("Abrir Pasta de Logs", lambda: self.controller.open_configured_folder("pasta_logs")),
            ]
        ):
            ctk.CTkButton(action_bar, text=text, command=command, width=170).grid(
                row=index // 3, column=index % 3, padx=6, pady=6, sticky="w"
            )

        self.feedback_label = ctk.CTkLabel(self, text="", justify="left", wraplength=900)
        self.feedback_label.grid(row=13, column=0, columnspan=3, sticky="w", padx=12, pady=(8, 20))

    def get_payload(self) -> dict:
        try:
            espaco_minimo = int(self.vars["espaco_minimo_gb"].get() or 0)
            retencao_logs = int(self.vars["retencao_logs_dias"].get() or 30)
        except ValueError as exc:
            raise ValueError("Os campos numéricos devem conter apenas números inteiros.") from exc
        return {
            "origem": self.vars["origem"].get().strip(),
            "destino_diario": self.vars["destino_diario"].get().strip(),
            "destino_semanal": self.vars["destino_semanal"].get().strip(),
            "horario_diario": self.vars["horario_diario"].get().strip(),
            "dia_semana": self.vars["dia_semana"].get().strip(),
            "horario_semanal": self.vars["horario_semanal"].get().strip(),
            "espaco_minimo_gb": espaco_minimo,
            "pasta_logs": self.vars["pasta_logs"].get().strip(),
            "retencao_logs_dias": retencao_logs,
            "modo_espelho": 1 if bool(self.vars["modo_espelho"].get()) else 0,
            "tema_aparencia": self.vars["tema_aparencia"].get(),
        }

    def set_values(self, config: dict) -> None:
        for key, variable in self.vars.items():
            if key == "modo_espelho":
                variable.set(bool(config.get(key, 0)))
            else:
                variable.set(config.get(key, ""))

    def set_feedback(self, text: str, success: bool = True) -> None:
        if self.feedback_label:
            self.feedback_label.configure(text=text, text_color=("#14532D" if success else "#B91C1C"))

    def _save(self) -> None:
        try:
            self.controller.save_settings(self.get_payload())
        except ValueError as exc:
            self.set_feedback(str(exc), success=False)

    def _validate_paths(self) -> None:
        try:
            self.controller.validate_settings(self.get_payload())
        except ValueError as exc:
            self.set_feedback(str(exc), success=False)

    def _test_permissions(self) -> None:
        try:
            self.controller.test_settings_permissions(self.get_payload())
        except ValueError as exc:
            self.set_feedback(str(exc), success=False)
