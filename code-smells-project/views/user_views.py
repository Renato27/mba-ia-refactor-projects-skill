from flask import Blueprint, jsonify, request

from middlewares.auth import current_user


def build_user_blueprint(ctrl, auth):
    bp = Blueprint("usuarios", __name__)

    @bp.get("/usuarios")
    @auth.admin_only
    def listar_usuarios():
        usuarios = ctrl.list(request.args.get("limit"), request.args.get("offset"))
        return jsonify({"dados": usuarios, "sucesso": True}), 200

    @bp.get("/usuarios/<int:usuario_id>")
    @auth.required
    def buscar_usuario(usuario_id):
        return jsonify({"dados": ctrl.get(usuario_id, current_user()), "sucesso": True}), 200

    @bp.post("/usuarios")
    def criar_usuario():
        usuario_id = ctrl.create(request.get_json(silent=True))
        return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201

    @bp.post("/login")
    def login():
        usuario = ctrl.login(request.get_json(silent=True))
        return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}), 200

    return bp
