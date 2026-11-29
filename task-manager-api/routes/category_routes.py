from flask import Blueprint, jsonify, request

from constants import HTTP_CREATED, HTTP_OK


def build_category_blueprint(controller, auth):
    bp = Blueprint('categories', __name__)

    @bp.route('/categories', methods=['GET'])
    @auth.required
    def get_categories():
        return jsonify(controller.list(request.args)), HTTP_OK

    @bp.route('/categories', methods=['POST'])
    @auth.required
    def create_category():
        return jsonify(controller.create(request.get_json())), HTTP_CREATED

    @bp.route('/categories/<int:category_id>', methods=['PUT'])
    @auth.required
    def update_category(category_id):
        return jsonify(controller.update(category_id, request.get_json())), HTTP_OK

    @bp.route('/categories/<int:category_id>', methods=['DELETE'])
    @auth.admin_required
    def delete_category(category_id):
        return jsonify(controller.delete(category_id)), HTTP_OK

    return bp
