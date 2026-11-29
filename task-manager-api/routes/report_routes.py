from flask import Blueprint, jsonify, request

from constants import HTTP_OK


def build_report_blueprint(controller, auth):
    bp = Blueprint('reports', __name__)

    @bp.route('/reports/summary', methods=['GET'])
    @auth.manager_or_admin
    def summary_report():
        return jsonify(controller.summary(request.args)), HTTP_OK

    @bp.route('/reports/user/<int:user_id>', methods=['GET'])
    @auth.self_or_admin('user_id')
    def user_report(user_id):
        return jsonify(controller.user_report(user_id)), HTTP_OK

    return bp
