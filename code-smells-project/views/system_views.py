import logging

from flask import Blueprint, jsonify, request

from constants import API_VERSION
from middlewares.auth import require_admin

log = logging.getLogger(__name__)


def build_system_blueprint(ctrl):
    bp = Blueprint("sistema", __name__)

    @bp.get("/")
    def index():
        return jsonify({
            "mensagem": "Bem-vindo à API da Loja",
            "versao": API_VERSION,
            "endpoints": {
                "produtos": "/produtos",
                "usuarios": "/usuarios",
                "pedidos": "/pedidos",
                "login": "/login",
                "relatorios": "/relatorios/vendas",
                "health": "/health",
            },
        })

    @bp.get("/health")
    def health_check():
        try:
            return jsonify(ctrl.health()), 200
        except Exception:
            log.exception("health check failed")
            return jsonify({"status": "erro", "detalhes": "Falha ao consultar o banco"}), 500

    @bp.post("/admin/reset-db")
    @require_admin
    def reset_database():
        ctrl.reset_database()
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200

    @bp.post("/admin/query")
    @require_admin
    def executar_query():
        rows = ctrl.run_query(request.get_json(silent=True))
        if rows is None:
            return jsonify({"mensagem": "Query executada", "sucesso": True}), 200
        return jsonify({"dados": rows, "sucesso": True}), 200

    return bp
