from flask import Blueprint, jsonify, request

from constants import HTTP_CREATED, HTTP_OK
from middlewares.auth import current_user


def build_user_blueprint(controller, auth):
    bp = Blueprint('users', __name__)

    @bp.route('/users', methods=['GET'])
    @auth.manager_or_admin
    def get_users():
        return jsonify(controller.list(request.args)), HTTP_OK

    @bp.route('/users/<int:user_id>', methods=['GET'])
    @auth.self_or_admin('user_id')
    def get_user(user_id):
        return jsonify(controller.get(user_id, request.args)), HTTP_OK

    @bp.route('/users', methods=['POST'])
    @auth.optional
    def create_user():
        return jsonify(controller.create(request.get_json(), current_user())), HTTP_CREATED

    @bp.route('/users/<int:user_id>', methods=['PUT'])
    @auth.admin_required
    def update_user(user_id):
        return jsonify(controller.update(user_id, request.get_json())), HTTP_OK

    @bp.route('/users/<int:user_id>', methods=['DELETE'])
    @auth.admin_required
    def delete_user(user_id):
        return jsonify(controller.delete(user_id)), HTTP_OK

    @bp.route('/users/<int:user_id>/tasks', methods=['GET'])
    @auth.self_or_admin('user_id')
    def get_user_tasks(user_id):
        return jsonify(controller.list_tasks(user_id, request.args)), HTTP_OK

    @bp.route('/login', methods=['POST'])
    def login():
        return jsonify(controller.login(request.get_json())), HTTP_OK

    return bp
