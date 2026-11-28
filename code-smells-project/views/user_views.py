from flask import Blueprint, jsonify, request


def build_user_blueprint(ctrl):
    bp = Blueprint("usuarios", __name__)

    @bp.get("/usuarios")
    def listar_usuarios():
        return jsonify({"dados": ctrl.list(), "sucesso": True}), 200

    @bp.get("/usuarios/<int:id>")
    def buscar_usuario(id):
        return jsonify({"dados": ctrl.get(id), "sucesso": True}), 200

    @bp.post("/usuarios")
    def criar_usuario():
        usuario_id = ctrl.create(request.get_json(silent=True))
        return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201

    @bp.post("/login")
    def login():
        usuario = ctrl.login(request.get_json(silent=True))
        return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}), 200

    return bp
