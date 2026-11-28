from flask import Blueprint, request

from views.pagination import page_args
from views.responses import success


def build_product_blueprint(ctrl, auth):
    bp = Blueprint("produtos", __name__)

    @bp.get("/produtos")
    def listar_produtos():
        return success(dados=ctrl.list_all(*page_args()))

    @bp.get("/produtos/busca")
    def buscar_produtos():
        resultados = ctrl.search(
            request.args.get("q", ""), request.args.get("categoria", None),
            request.args.get("preco_min", None), request.args.get("preco_max", None),
            *page_args())
        return success(dados=resultados, total=len(resultados))

    @bp.get("/produtos/<id:produto_id>")
    def buscar_produto(produto_id):
        return success(dados=ctrl.get(produto_id))

    @bp.post("/produtos")
    @auth.admin_only
    def criar_produto():
        produto_id = ctrl.create(request.get_json(silent=True))
        return success(201, dados={"id": produto_id}, mensagem="Produto criado")

    @bp.put("/produtos/<id:produto_id>")
    @auth.admin_only
    def atualizar_produto(produto_id):
        ctrl.update(produto_id, request.get_json(silent=True))
        return success(mensagem="Produto atualizado")

    @bp.delete("/produtos/<id:produto_id>")
    @auth.admin_only
    def deletar_produto(produto_id):
        ctrl.delete(produto_id)
        return success(mensagem="Produto deletado")

    return bp
