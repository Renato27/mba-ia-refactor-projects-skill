import logging

from flask import Flask
from flask_cors import CORS

from config import Settings
from controllers.category_controller import CategoryController
from controllers.report_controller import ReportController
from controllers.task_controller import TaskController
from controllers.user_controller import UserController
from database import init_db
from middlewares.auth import build_admin_guard
from middlewares.error_handler import register_error_handlers
from models import Category, Task, User
from routes.category_routes import build_category_blueprint
from routes.report_routes import build_report_blueprint
from routes.system_routes import build_system_blueprint
from routes.task_routes import build_task_blueprint
from routes.user_routes import build_user_blueprint
from utils.tokens import TokenSigner


def create_app(settings):
    logging.basicConfig(level=logging.INFO)
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = settings.database_uri
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = settings.secret_key

    CORS(app, origins=settings.cors_origins)
    init_db(app)

    admin_required = build_admin_guard(settings.admin_token)
    app.register_blueprint(build_task_blueprint(TaskController(Task, User, Category)))
    app.register_blueprint(build_user_blueprint(
        UserController(User, Task, TokenSigner(settings.secret_key)), admin_required))
    app.register_blueprint(build_category_blueprint(CategoryController(Category, Task), admin_required))
    app.register_blueprint(build_report_blueprint(ReportController(Task, User, Category)))
    app.register_blueprint(build_system_blueprint())
    register_error_handlers(app)
    return app


settings = Settings()
app = create_app(settings)

if __name__ == '__main__':
    app.run(debug=settings.debug, host=settings.host, port=settings.port)
