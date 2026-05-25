from __future__ import annotations

APP_NAME = "JF Gerenciador de Backup"
APP_VERSION = "0.1.0"

BACKUP_DAILY = "diario"
BACKUP_WEEKLY = "semanal"
BACKUP_TYPES = (BACKUP_DAILY, BACKUP_WEEKLY)

STATUS_OK = "OK"
STATUS_WARNING = "ATENCAO"
STATUS_ERROR = "ERRO"
STATUS_RUNNING = "EM_EXECUCAO"
STATUS_NOT_CONFIGURED = "NAO_CONFIGURADO"
STATUS_STOPPED = "INTERROMPIDO"

STATUS_LABELS = {
    STATUS_OK: "OK",
    STATUS_WARNING: "Atenção",
    STATUS_ERROR: "Erro",
    STATUS_RUNNING: "Em execução",
    STATUS_NOT_CONFIGURED: "Não configurado",
    STATUS_STOPPED: "Interrompido",
}

STATUS_COLORS = {
    STATUS_OK: "#2E8B57",
    STATUS_WARNING: "#D4A017",
    STATUS_ERROR: "#C0392B",
    STATUS_RUNNING: "#1F6FEB",
    STATUS_NOT_CONFIGURED: "#8E8E93",
    STATUS_STOPPED: "#6C757D",
}

WEEKDAY_MAP = {
    "SEG": "MON",
    "TER": "TUE",
    "QUA": "WED",
    "QUI": "THU",
    "SEX": "FRI",
    "SAB": "SAT",
    "DOM": "SUN",
}

WEEKDAY_OPTIONS = ["SEG", "TER", "QUA", "QUI", "SEX", "SAB", "DOM"]

ROBOCOPY_BASE_FLAGS = [
    "/E",
    "/XO",
    "/FFT",
    "/R:2",
    "/W:5",
    "/Z",
    "/COPY:DAT",
    "/DCOPY:T",
    "/TEE",
]

DEFAULT_CONFIG = {
    "origem": "",
    "destino_diario": "",
    "destino_semanal": "",
    "horario_diario": "19:00",
    "dia_semana": "DOM",
    "horario_semanal": "09:00",
    "pasta_logs": "",
    "espaco_minimo_gb": 20,
    "telegram_ativo": 0,
    "telegram_token": "",
    "telegram_chat_id": "",
    "retencao_logs_dias": 30,
    "modo_espelho": 0,
    "tema_aparencia": "System",
}

TELEGRAM_EVENTS = {
    "backup_started": "Backup iniciado",
    "backup_success": "Backup concluído com sucesso",
    "backup_warning": "Backup concluído com alerta",
    "backup_error": "Backup concluído com erro",
    "destination_unavailable": "HD destino indisponível",
    "low_disk_space": "Espaço em disco baixo",
    "robocopy_failure": "Falha ao executar Robocopy",
    "schedule_failure": "Falha no agendamento",
    "weekly_summary": "Resumo semanal",
}
