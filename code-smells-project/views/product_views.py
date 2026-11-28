from flask import Blueprint, jsonify, request


def build_product_blueprint(ctrl):
    bp = Blueprint("produtos", __name__)

    @bp.get("/produtos")
    def listar_produtos():
        return jsonify({"dados": ctrl.list(), "sucesso": True}), 200

    @bp.get("/produtos/busca")
    def buscar_produtos():
        resultados = ctrl.search(
            request.args.get("q", ""), request.args.get("categoria", None),
            request.args.get("preco_min", None), request.args.get("preco_max", None))
        return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200

    @bp.get("/produtos/<int:id>")
    def buscar_produto(id):
        return jsonify({"dados": ctrl.get(id), "sucesso": True}), 200

    @bp.post("/produtos")
    def criar_produto():
        produto_id = ctrl.create(request.get_json(silent=True))
        return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201

    @bp.put("/produtos/<int:id>")
    def atualizar_produto(id):
        ctrl.update(id, request.get_json(silent=True))
        return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200

    @bp.delete("/produtos/<int:id>")
    def deletar_produto(id):
        ctrl.delete(id)
        return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200

    return bp
