import sqlite3

from flask import current_app, g

from database.schema import SCHEMA
from database.seed import seed


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(seed_passwords):
    """Create tables and seed on an empty database (same behavior as the original boot)."""
    db = get_db()
    with db:
        for statement in SCHEMA:
            db.execute(statement)
    if db.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] == 0:
        seed(db, seed_passwords)
