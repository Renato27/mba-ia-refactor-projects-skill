from flask import Blueprint, jsonify, request


def build_category_blueprint(controller, auth):
    bp = Blueprint('categories', __name__)

    @bp.route('/categories', methods=['GET'])
    @auth.required
    def get_categories():
        return jsonify(controller.list(request.args)), 200

    @bp.route('/categories', methods=['POST'])
    @auth.required
    def create_category():
        return jsonify(controller.create(request.get_json())), 201

    @bp.route('/categories/<int:category_id>', methods=['PUT'])
    @auth.required
    def update_category(category_id):
        return jsonify(controller.update(category_id, request.get_json())), 200

    @bp.route('/categories/<int:category_id>', methods=['DELETE'])
    @auth.admin_required
    def delete_category(category_id):
        return jsonify(controller.delete(category_id)), 200

    return bp
