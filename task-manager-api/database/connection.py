import logging

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event

from errors import InternalError

log = logging.getLogger(__name__)

db = SQLAlchemy()


def _enable_sqlite_foreign_keys(dbapi_connection, _record):
    cursor = dbapi_connection.cursor()
    cursor.execute('PRAGMA foreign_keys = ON')
    cursor.close()


def init_db(app):
    """Bind the extension to the app and create the schema (as the app always did on boot)."""
    db.init_app(app)
    with app.app_context():
        if db.engine.dialect.name == 'sqlite':
            event.listen(db.engine, 'connect', _enable_sqlite_foreign_keys)
            db.engine.dispose()  # drop connections opened before the listener existed
        db.create_all()


def commit_or_raise(error_message):
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        log.exception(error_message)
        raise InternalError(error_message)
