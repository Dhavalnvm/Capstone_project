"""python -m db.clickhouse.migrate: applies schema/*.sql in order. Every statement is IF NOT EXISTS."""
from __future__ import annotations

from pathlib import Path

from db.clickhouse.client import db_name, get_admin_client

SCHEMA_DIR = Path(__file__).parent / "schema"


def split_statements(text: str) -> list[str]:
    return [s.strip() for s in text.split(";") if s.strip()]


def main() -> None:
    client, db = get_admin_client(), db_name()
    for path in sorted(SCHEMA_DIR.glob("*.sql")):
        for stmt in split_statements(path.read_text(encoding="utf-8")):
            client.command(stmt.replace("{db}", db))
        print(f"applied {path.name}")


if __name__ == "__main__":
    main()