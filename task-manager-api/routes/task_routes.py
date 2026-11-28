from flask import Blueprint, jsonify, request

from middlewares.auth import current_user


def build_task_blueprint(controller, auth):
    bp = Blueprint('tasks', __name__)

    @bp.route('/tasks', methods=['GET'])
    @auth.required
    def get_tasks():
        return jsonify(controller.list(request.args)), 200

    @bp.route('/tasks/<int:task_id>', methods=['GET'])
    @auth.required
    def get_task(task_id):
        return jsonify(controller.get(task_id)), 200

    @bp.route('/tasks', methods=['POST'])
    @auth.required
    def create_task():
        return jsonify(controller.create(request.get_json(), current_user())), 201

    @bp.route('/tasks/<int:task_id>', methods=['PUT'])
    @auth.required
    def update_task(task_id):
        return jsonify(controller.update(task_id, request.get_json(), current_user())), 200

    @bp.route('/tasks/<int:task_id>', methods=['DELETE'])
    @auth.required
    def delete_task(task_id):
        return jsonify(controller.delete(task_id, current_user())), 200

    @bp.route('/tasks/search', methods=['GET'])
    @auth.required
    def search_tasks():
        return jsonify(controller.search(request.args)), 200

    @bp.route('/tasks/stats', methods=['GET'])
    @auth.required
    def task_stats():
        return jsonify(controller.stats()), 200

    return bp
