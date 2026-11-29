from flask import Blueprint, jsonify, request

from constants import HTTP_CREATED, HTTP_OK
from middlewares.auth import current_user


def build_task_blueprint(controller, auth):
    bp = Blueprint('tasks', __name__)

    @bp.route('/tasks', methods=['GET'])
    @auth.required
    def get_tasks():
        return jsonify(controller.list(request.args, current_user())), HTTP_OK

    @bp.route('/tasks/<int:task_id>', methods=['GET'])
    @auth.required
    def get_task(task_id):
        return jsonify(controller.get(task_id, current_user())), HTTP_OK

    @bp.route('/tasks', methods=['POST'])
    @auth.required
    def create_task():
        return jsonify(controller.create(request.get_json(), current_user())), HTTP_CREATED

    @bp.route('/tasks/<int:task_id>', methods=['PUT'])
    @auth.required
    def update_task(task_id):
        return jsonify(controller.update(task_id, request.get_json(), current_user())), HTTP_OK

    @bp.route('/tasks/<int:task_id>', methods=['DELETE'])
    @auth.required
    def delete_task(task_id):
        return jsonify(controller.delete(task_id, current_user())), HTTP_OK

    @bp.route('/tasks/search', methods=['GET'])
    @auth.required
    def search_tasks():
        return jsonify(controller.search(request.args, current_user())), HTTP_OK

    @bp.route('/tasks/stats', methods=['GET'])
    @auth.required
    def task_stats():
        return jsonify(controller.stats(current_user())), HTTP_OK

    return bp
