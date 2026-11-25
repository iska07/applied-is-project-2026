import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import event, text
from sqlmodel import Session, SQLModel, create_engine

load_dotenv()


def make_engine(url: str):
    if not url.startswith("sqlite:"):
        raise ValueError("This teaching project supports SQLite; see docs/architecture.md.")
    engine = create_engine(url, connect_args={"check_same_thread": False, "timeout": 30})

    @event.listens_for(engine, "connect")
    def configure_sqlite(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=30000")
        cursor.close()

    return engine


Path("data").mkdir(exist_ok=True)
engine = make_engine(os.getenv("DATABASE_URL", "sqlite:///data/fitness.db"))


def create_db():
    from app.database import models  # noqa: F401: register metadata
    SQLModel.metadata.create_all(engine)
    with engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA journal_mode=WAL")


def get_session():
    with Session(engine) as session:
        yield session


def write_lock(session: Session):
    # Serialize check-and-write operations, including overlap checks, across processes.
    # Authentication uses its own dependency session, so this transaction is fresh.
    session.execute(text("BEGIN IMMEDIATE"))
