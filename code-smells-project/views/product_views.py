from flask import Blueprint, jsonify, request


def build_product_blueprint(ctrl, auth):
    bp = Blueprint("produtos", __name__)

    @bp.get("/produtos")
    def listar_produtos():
        produtos = ctrl.list(request.args.get("limit"), request.args.get("offset"))
        return jsonify({"dados": produtos, "sucesso": True}), 200

    @bp.get("/produtos/busca")
    def buscar_produtos():
        resultados = ctrl.search(
            request.args.get("q", ""), request.args.get("categoria", None),
            request.args.get("preco_min", None), request.args.get("preco_max", None),
            request.args.get("limit"), request.args.get("offset"))
        return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200

    @bp.get("/produtos/<int:produto_id>")
    def buscar_produto(produto_id):
        return jsonify({"dados": ctrl.get(produto_id), "sucesso": True}), 200

    @bp.post("/produtos")
    @auth.admin_only
    def criar_produto():
        produto_id = ctrl.create(request.get_json(silent=True))
        return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201

    @bp.put("/produtos/<int:produto_id>")
    @auth.admin_only
    def atualizar_produto(produto_id):
        ctrl.update(produto_id, request.get_json(silent=True))
        return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200

    @bp.delete("/produtos/<int:produto_id>")
    @auth.admin_only
    def deletar_produto(produto_id):
        ctrl.delete(produto_id)
        return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200

    return bp
