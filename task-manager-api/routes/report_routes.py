from flask import Blueprint, jsonify, request


def build_report_blueprint(controller, auth):
    bp = Blueprint('reports', __name__)

    @bp.route('/reports/summary', methods=['GET'])
    @auth.required
    def summary_report():
        return jsonify(controller.summary(request.args)), 200

    @bp.route('/reports/user/<int:user_id>', methods=['GET'])
    @auth.self_or_admin('user_id')
    def user_report(user_id):
        return jsonify(controller.user_report(user_id)), 200

    return bp
