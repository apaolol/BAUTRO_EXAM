import os
from pathlib import Path

from sqlalchemy import event
from sqlalchemy.engine import URL
from sqlmodel import create_engine

backend_dir = Path(__file__).resolve().parents[1]
database_path = backend_dir / os.getenv("BAUTROBOOK_DB_PATH", "bautrobook.db")
engine = create_engine(
    URL.create("sqlite", database=str(database_path)),
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def enable_foreign_keys(connection, _connection_record):
    cursor = connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys = ON")
    finally:
        cursor.close()
