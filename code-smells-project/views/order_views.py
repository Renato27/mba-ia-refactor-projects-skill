from flask import Blueprint, request

from middlewares.auth import current_user
from views.pagination import page_args
from views.responses import success


def build_order_blueprint(ctrl, auth):
    bp = Blueprint("pedidos", __name__)

    @bp.post("/pedidos")
    @auth.required
    def criar_pedido():
        resultado = ctrl.create(request.get_json(silent=True), current_user())
        return success(201, dados=resultado, mensagem="Pedido criado com sucesso")

    @bp.get("/pedidos")
    @auth.admin_only
    def listar_todos_pedidos():
        return success(dados=ctrl.list_all(*page_args()))

    @bp.get("/pedidos/usuario/<id:usuario_id>")
    @auth.required
    def listar_pedidos_usuario(usuario_id):
        return success(dados=ctrl.list_by_user(usuario_id, current_user(), *page_args()))

    @bp.put("/pedidos/<id:pedido_id>/status")
    @auth.admin_only
    def atualizar_status_pedido(pedido_id):
        ctrl.update_status(pedido_id, request.get_json(silent=True))
        return success(mensagem="Status atualizado")

    @bp.get("/relatorios/vendas")
    @auth.admin_only
    def relatorio_vendas():
        return success(dados=ctrl.sales_report())

    return bp
