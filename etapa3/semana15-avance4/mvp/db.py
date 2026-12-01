import os
import sqlite3
from pathlib import Path

from flask import current_app, g

MVP_DIR = Path(__file__).resolve().parent
SCHEMA_FILE = MVP_DIR / "schema.sql"
SEED_FILE = MVP_DIR / "seed.sql"
DEFAULT_DB_PATH = MVP_DIR / "instance" / "bookverse_rf.db"


def resolve_db_path(db_path=None):
    if db_path is not None:
        return Path(db_path)
    return Path(os.environ.get("BOOKVERSE_DB", DEFAULT_DB_PATH))


def connect(db_path):
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path):
    """Crea esquema y datos semilla solo si el archivo de base de datos no existe."""
    db_path = Path(db_path)
    if db_path.exists():
        return
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = connect(db_path)
    try:
        conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
        conn.executescript(SEED_FILE.read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DB_PATH"])
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()
