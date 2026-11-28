from datetime import datetime

from flask import Blueprint

from constants import API_VERSION


def build_system_blueprint():
    bp = Blueprint('system', __name__)

    @bp.route('/health')
    def health():
        return {'status': 'ok', 'timestamp': str(datetime.now())}

    @bp.route('/')
    def index():
        return {'message': 'Task Manager API', 'version': API_VERSION}

    return bp
