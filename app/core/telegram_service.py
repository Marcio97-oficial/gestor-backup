from __future__ import annotations

from dataclasses import dataclass

import requests


@dataclass(slots=True)
class TelegramResult:
    success: bool
    message: str


class TelegramService:
    BASE_URL = "https://api.telegram.org"

    def send_message(self, token: str, chat_id: str, message: str) -> TelegramResult:
        if not token or not chat_id:
            return TelegramResult(False, "Token ou Chat ID não configurados.")
        try:
            response = requests.post(
                f"{self.BASE_URL}/bot{token}/sendMessage",
                json={"chat_id": chat_id, "text": message},
                timeout=15,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            return TelegramResult(False, f"Falha ao enviar mensagem para o Telegram: {exc}")
        return TelegramResult(True, "Mensagem enviada com sucesso.")
