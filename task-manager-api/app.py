import logging

from flask import Flask
from flask_cors import CORS

from config import Settings
from controllers.category_controller import CategoryController
from controllers.report_controller import ReportController
from controllers.task_controller import TaskController
from controllers.user_controller import UserController
from database import init_db
from middlewares.auth import Auth
from middlewares.error_handler import register_error_handlers
from models import Category, Task, User
from routes.category_routes import build_category_blueprint
from routes.report_routes import build_report_blueprint
from routes.system_routes import build_system_blueprint
from routes.task_routes import build_task_blueprint
from routes.user_routes import build_user_blueprint
from utils.pagination import Paginator
from utils.tokens import TokenSigner


def create_app(settings):
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = settings.database_uri
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = settings.secret_key
    app.config['MAX_CONTENT_LENGTH'] = settings.max_content_length
    # Exceptions raised by the driver would otherwise print bound parameters (password hashes, e-mails) into logs.
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {'hide_parameters': True}

    if settings.cors_origins:
        CORS(app, origins=settings.cors_origins)
    init_db(app)
    with app.app_context():
        User.wrap_raw_legacy_hashes()

    token_signer = TokenSigner(settings.secret_key, settings.token_ttl)
    auth = Auth(settings.admin_token, token_signer, User)
    paginator = Paginator(settings.default_page_size, settings.max_page_size)
    app.register_blueprint(build_task_blueprint(TaskController(Task, User, Category, paginator), auth))
    app.register_blueprint(build_user_blueprint(UserController(User, Task, token_signer, paginator), auth))
    app.register_blueprint(build_category_blueprint(CategoryController(Category, Task, paginator), auth))
    app.register_blueprint(build_report_blueprint(ReportController(Task, User, Category, paginator), auth))
    app.register_blueprint(build_system_blueprint())
    register_error_handlers(app)
    return app


def main():
    logging.basicConfig(level=logging.INFO)
    settings = Settings()
    create_app(settings).run(debug=settings.debug, host=settings.host, port=settings.port)


if __name__ == '__main__':
    main()
