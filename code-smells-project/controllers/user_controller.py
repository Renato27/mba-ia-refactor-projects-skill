import logging

from constants import FAILED, USER_TYPE_CUSTOMER
from controllers.access import ensure_owner_or_admin
from errors import ConflictError, NotFoundError, UnauthorizedError
from utils.security import hash_password, issue_token, verify_password
from validators.user_validator import validate_login, validate_new_user

log = logging.getLogger(__name__)


class UserController:
    def __init__(self, users, secret_key, page_limits):
        self.users = users
        self.secret_key = secret_key
        self.page_limits = page_limits

    def list_all(self, limit, offset):
        return self.users.list_all(*self.page_limits.parse(limit, offset))

    def get(self, usuario_id, current_user):
        ensure_owner_or_admin(current_user, usuario_id)
        usuario = self.users.get(usuario_id)
        if not usuario:
            raise NotFoundError("Usuário não encontrado")
        return usuario

    def create(self, dados):
        nome, email, senha = validate_new_user(dados)
        if self.users.find_by_email(email):
            raise ConflictError("Email já cadastrado")
        usuario_id = self.users.create(nome, email, hash_password(senha), USER_TYPE_CUSTOMER)
        log.info("Usuário criado id=%s", usuario_id)
        return usuario_id

    def login(self, dados):
        email, senha = validate_login(dados)
        for row in self.users.find_by_email(email):
            ok, needs_upgrade = verify_password(row["senha"], senha)
            if ok:
                if needs_upgrade:
                    self.users.update_password_hash(row["id"], hash_password(senha))
                log.info("Login bem-sucedido id=%s", row["id"])
                return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"],
                        "token": issue_token(self.secret_key, row["id"])}
        log.info("Login falhou")
        raise UnauthorizedError("Email ou senha inválidos", FAILED)
