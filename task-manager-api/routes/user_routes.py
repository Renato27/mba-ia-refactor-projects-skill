from flask import Blueprint, jsonify, request


def build_user_blueprint(controller, admin_required):
    bp = Blueprint('users', __name__)

    @bp.route('/users', methods=['GET'])
    def get_users():
        return jsonify(controller.list(request.args)), 200

    @bp.route('/users/<int:user_id>', methods=['GET'])
    def get_user(user_id):
        return jsonify(controller.get(user_id)), 200

    @bp.route('/users', methods=['POST'])
    def create_user():
        return jsonify(controller.create(request.get_json())), 201

    @bp.route('/users/<int:user_id>', methods=['PUT'])
    @admin_required
    def update_user(user_id):
        return jsonify(controller.update(user_id, request.get_json())), 200

    @bp.route('/users/<int:user_id>', methods=['DELETE'])
    @admin_required
    def delete_user(user_id):
        return jsonify(controller.delete(user_id)), 200

    @bp.route('/users/<int:user_id>/tasks', methods=['GET'])
    def get_user_tasks(user_id):
        return jsonify(controller.list_tasks(user_id)), 200

    @bp.route('/login', methods=['POST'])
    def login():
        return jsonify(controller.login(request.get_json())), 200

    return bp
