from flask import Blueprint, jsonify, request


def build_task_blueprint(controller):
    bp = Blueprint('tasks', __name__)

    @bp.route('/tasks', methods=['GET'])
    def get_tasks():
        return jsonify(controller.list(request.args)), 200

    @bp.route('/tasks/<int:task_id>', methods=['GET'])
    def get_task(task_id):
        return jsonify(controller.get(task_id)), 200

    @bp.route('/tasks', methods=['POST'])
    def create_task():
        return jsonify(controller.create(request.get_json())), 201

    @bp.route('/tasks/<int:task_id>', methods=['PUT'])
    def update_task(task_id):
        return jsonify(controller.update(task_id, request.get_json())), 200

    @bp.route('/tasks/<int:task_id>', methods=['DELETE'])
    def delete_task(task_id):
        return jsonify(controller.delete(task_id)), 200

    @bp.route('/tasks/search', methods=['GET'])
    def search_tasks():
        return jsonify(controller.search(request.args)), 200

    @bp.route('/tasks/stats', methods=['GET'])
    def task_stats():
        return jsonify(controller.stats()), 200

    return bp
