from flask import Blueprint, request

from middlewares.auth import current_user
from views.pagination import page_args
from views.responses import success


def build_user_blueprint(ctrl, auth):
    bp = Blueprint("usuarios", __name__)

    @bp.get("/usuarios")
    @auth.admin_only
    def listar_usuarios():
        return success(dados=ctrl.list_all(*page_args()))

    @bp.get("/usuarios/<id:usuario_id>")
    @auth.required
    def buscar_usuario(usuario_id):
        return success(dados=ctrl.get(usuario_id, current_user()))

    @bp.post("/usuarios")
    def criar_usuario():
        usuario_id = ctrl.create(request.get_json(silent=True))
        return success(201, dados={"id": usuario_id})

    @bp.post("/login")
    def login():
        usuario = ctrl.login(request.get_json(silent=True))
        return success(dados=usuario, mensagem="Login OK")

    return bp
