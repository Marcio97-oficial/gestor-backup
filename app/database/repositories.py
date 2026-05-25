from __future__ import annotations

from typing import Any

from app.database.database import DatabaseManager
from app.utils.constants import DEFAULT_CONFIG


class ConfigRepository:
    def __init__(self, database: DatabaseManager) -> None:
        self.database = database
        self.ensure_default_row()

    def ensure_default_row(self) -> None:
        with self.database.connect() as connection:
            existing = connection.execute("SELECT id FROM configuracoes WHERE id = 1").fetchone()
            if existing:
                return
            columns = ", ".join(["id", *DEFAULT_CONFIG.keys()])
            placeholders = ", ".join(["?"] * (len(DEFAULT_CONFIG) + 1))
            values = [1, *DEFAULT_CONFIG.values()]
            connection.execute(
                f"INSERT INTO configuracoes ({columns}) VALUES ({placeholders})",
                values,
            )

    def get(self) -> dict[str, Any]:
        with self.database.connect() as connection:
            row = connection.execute("SELECT * FROM configuracoes WHERE id = 1").fetchone()
        if row is None:
            return DEFAULT_CONFIG.copy()
        data = dict(row)
        return {**DEFAULT_CONFIG, **data}

    def update(self, payload: dict[str, Any]) -> None:
        current = {**DEFAULT_CONFIG, **self.get(), **payload}
        assignments = ", ".join([f"{column} = ?" for column in current.keys()])
        values = list(current.values())
        with self.database.connect() as connection:
            connection.execute(
                f"UPDATE configuracoes SET {assignments} WHERE id = 1",
                values,
            )


class BackupExecutionRepository:
    def __init__(self, database: DatabaseManager) -> None:
        self.database = database

    def create(self, payload: dict[str, Any]) -> int:
        columns = ", ".join(payload.keys())
        placeholders = ", ".join(["?"] * len(payload))
        with self.database.connect() as connection:
            cursor = connection.execute(
                f"INSERT INTO execucoes_backup ({columns}) VALUES ({placeholders})",
                list(payload.values()),
            )
            return int(cursor.lastrowid)

    def update(self, execution_id: int, payload: dict[str, Any]) -> None:
        assignments = ", ".join([f"{column} = ?" for column in payload.keys()])
        with self.database.connect() as connection:
            connection.execute(
                f"UPDATE execucoes_backup SET {assignments} WHERE id = ?",
                [*payload.values(), execution_id],
            )

    def list_recent(self, limit: int = 100) -> list[dict[str, Any]]:
        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM execucoes_backup
                ORDER BY datetime(data_inicio) DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_by_status(self, status: str) -> list[dict[str, Any]]:
        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM execucoes_backup
                WHERE status = ?
                ORDER BY datetime(data_inicio) DESC
                """,
                (status,),
            ).fetchall()
        return [dict(row) for row in rows]

    def last_by_type(self, backup_type: str) -> dict[str, Any] | None:
        with self.database.connect() as connection:
            row = connection.execute(
                """
                SELECT *
                FROM execucoes_backup
                WHERE tipo_backup = ?
                ORDER BY datetime(data_inicio) DESC
                LIMIT 1
                """,
                (backup_type,),
            ).fetchone()
        return dict(row) if row else None

    def filtered(
        self,
        date_start: str | None = None,
        date_end: str | None = None,
        backup_type: str | None = None,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if date_start:
            clauses.append("date(data_inicio) >= date(?)")
            params.append(date_start)
        if date_end:
            clauses.append("date(data_inicio) <= date(?)")
            params.append(date_end)
        if backup_type and backup_type != "TODOS":
            clauses.append("tipo_backup = ?")
            params.append(backup_type)
        if status and status != "TODOS":
            clauses.append("status = ?")
            params.append(status)
        where_clause = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        query = f"""
            SELECT *
            FROM execucoes_backup
            {where_clause}
            ORDER BY datetime(data_inicio) DESC
        """
        with self.database.connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]


class AlertRepository:
    def __init__(self, database: DatabaseManager) -> None:
        self.database = database

    def create(self, payload: dict[str, Any]) -> int:
        columns = ", ".join(payload.keys())
        placeholders = ", ".join(["?"] * len(payload))
        with self.database.connect() as connection:
            cursor = connection.execute(
                f"INSERT INTO alertas ({columns}) VALUES ({placeholders})",
                list(payload.values()),
            )
            return int(cursor.lastrowid)

    def update(self, alert_id: int, payload: dict[str, Any]) -> None:
        assignments = ", ".join([f"{column} = ?" for column in payload.keys()])
        with self.database.connect() as connection:
            connection.execute(
                f"UPDATE alertas SET {assignments} WHERE id = ?",
                [*payload.values(), alert_id],
            )

    def list_recent(self, limit: int = 100) -> list[dict[str, Any]]:
        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM alertas
                ORDER BY datetime(data_hora) DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]
