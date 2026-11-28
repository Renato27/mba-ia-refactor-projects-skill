from flask import Blueprint, jsonify, request

from middlewares.auth import current_user


def build_order_blueprint(ctrl, auth):
    bp = Blueprint("pedidos", __name__)

    @bp.post("/pedidos")
    @auth.required
    def criar_pedido():
        resultado = ctrl.create(request.get_json(silent=True), current_user())
        return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201

    @bp.get("/pedidos")
    @auth.admin_only
    def listar_todos_pedidos():
        pedidos = ctrl.list_all(request.args.get("limit"), request.args.get("offset"))
        return jsonify({"dados": pedidos, "sucesso": True}), 200

    @bp.get("/pedidos/usuario/<int:usuario_id>")
    @auth.required
    def listar_pedidos_usuario(usuario_id):
        pedidos = ctrl.list_by_user(usuario_id, current_user(),
                                    request.args.get("limit"), request.args.get("offset"))
        return jsonify({"dados": pedidos, "sucesso": True}), 200

    @bp.put("/pedidos/<int:pedido_id>/status")
    @auth.admin_only
    def atualizar_status_pedido(pedido_id):
        ctrl.update_status(pedido_id, request.get_json(silent=True))
        return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200

    @bp.get("/relatorios/vendas")
    @auth.admin_only
    def relatorio_vendas():
        return jsonify({"dados": ctrl.sales_report(), "sucesso": True}), 200

    return bp
