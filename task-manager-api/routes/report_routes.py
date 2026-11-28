from flask import Blueprint, jsonify


def build_report_blueprint(controller):
    bp = Blueprint('reports', __name__)

    @bp.route('/reports/summary', methods=['GET'])
    def summary_report():
        return jsonify(controller.summary()), 200

    @bp.route('/reports/user/<int:user_id>', methods=['GET'])
    def user_report(user_id):
        return jsonify(controller.user_report(user_id)), 200

    return bp
