from flask import Blueprint, jsonify, request


def build_category_blueprint(controller, admin_required):
    bp = Blueprint('categories', __name__)

    @bp.route('/categories', methods=['GET'])
    def get_categories():
        return jsonify(controller.list(request.args)), 200

    @bp.route('/categories', methods=['POST'])
    def create_category():
        return jsonify(controller.create(request.get_json())), 201

    @bp.route('/categories/<int:cat_id>', methods=['PUT'])
    def update_category(cat_id):
        return jsonify(controller.update(cat_id, request.get_json())), 200

    @bp.route('/categories/<int:cat_id>', methods=['DELETE'])
    @admin_required
    def delete_category(cat_id):
        return jsonify(controller.delete(cat_id)), 200

    return bp
