import logging
from functools import partial

from flask import Flask
from flask_cors import CORS

from config.settings import Settings
from controllers.order_controller import OrderController
from controllers.product_controller import ProductController
from controllers.system_controller import SystemController
from controllers.user_controller import UserController
from database.connection import close_db, get_db, init_db
from middlewares.auth import Auth
from middlewares.error_handler import register_error_handlers
from models.order_model import OrderModel
from models.product_model import ProductModel
from models.system_model import SystemModel
from models.user_model import UserModel
from utils.security import issue_token
from validators.common import PageLimits
from views.order_views import build_order_blueprint
from views.product_views import build_product_blueprint
from views.responses import IdConverter
from views.system_views import build_system_blueprint
from views.user_views import build_user_blueprint

log = logging.getLogger(__name__)


def create_app(settings=None):
    settings = settings or Settings()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    app = Flask(__name__)
    app.config.update(SECRET_KEY=settings.secret_key, DATABASE_PATH=settings.database_path,
                      ADMIN_TOKEN=settings.admin_token, TOKEN_TTL=settings.token_ttl,
                      MAX_CONTENT_LENGTH=settings.max_request_bytes)
    app.url_map.converters["id"] = IdConverter
    CORS(app, origins=settings.cors_origins)
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db(settings.seed_passwords)

    users = UserModel(get_db)
    auth = Auth(users)
    page_limits = PageLimits(settings.page_size, settings.max_page_size)
    issue = partial(issue_token, settings.secret_key)
    app.register_blueprint(build_product_blueprint(
        ProductController(ProductModel(get_db), page_limits), auth))
    app.register_blueprint(build_user_blueprint(UserController(users, issue, page_limits), auth))
    app.register_blueprint(build_order_blueprint(OrderController(OrderModel(get_db), page_limits), auth))
    app.register_blueprint(build_system_blueprint(
        SystemController(SystemModel(get_db), settings.environment)))
    register_error_handlers(app)
    return app


settings = Settings()
app = create_app(settings)

if __name__ == "__main__":
    log.info("SERVIDOR INICIADO - rodando em http://%s:%s", settings.host, settings.port)
    app.run(host=settings.host, port=settings.port, debug=settings.debug)
