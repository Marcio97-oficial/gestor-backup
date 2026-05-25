from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


SCHEMA = """
CREATE TABLE IF NOT EXISTS configuracoes (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    origem TEXT,
    destino_diario TEXT,
    destino_semanal TEXT,
    horario_diario TEXT,
    dia_semana TEXT,
    horario_semanal TEXT,
    pasta_logs TEXT,
    espaco_minimo_gb INTEGER,
    telegram_ativo INTEGER DEFAULT 0,
    telegram_token TEXT,
    telegram_chat_id TEXT,
    retencao_logs_dias INTEGER DEFAULT 30,
    modo_espelho INTEGER DEFAULT 0,
    tema_aparencia TEXT DEFAULT 'System'
);

CREATE TABLE IF NOT EXISTS execucoes_backup (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo_backup TEXT NOT NULL,
    data_inicio TEXT NOT NULL,
    data_fim TEXT,
    duracao INTEGER,
    status TEXT NOT NULL,
    arquivos_copiados INTEGER DEFAULT 0,
    arquivos_ignorados INTEGER DEFAULT 0,
    falhas INTEGER DEFAULT 0,
    caminho_log TEXT,
    comando_executado TEXT,
    codigo_saida INTEGER,
    mensagem TEXT
);

CREATE TABLE IF NOT EXISTS alertas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    data_hora TEXT NOT NULL,
    tipo TEXT NOT NULL,
    mensagem TEXT NOT NULL,
    enviado_telegram INTEGER DEFAULT 0,
    status_envio TEXT
);
"""


class DatabaseManager:
    def __init__(self, database_path: Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(SCHEMA)
