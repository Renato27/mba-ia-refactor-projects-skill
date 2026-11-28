import logging

from flask_sqlalchemy import SQLAlchemy

from errors import InternalError

log = logging.getLogger(__name__)

db = SQLAlchemy()


def init_db(app):
    """Bind the extension to the app and create the schema (as the app always did on boot)."""
    db.init_app(app)
    with app.app_context():
        db.create_all()


def commit_or_raise(error_message):
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        log.exception(error_message)
        raise InternalError(error_message)
