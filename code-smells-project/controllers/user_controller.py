import logging

from constants import USER_TYPE_CUSTOMER
from errors import NotFoundError, UnauthorizedError, ValidationError
from utils.security import hash_password, verify_password

log = logging.getLogger(__name__)


class UserController:
    def __init__(self, users):
        self.users = users

    def list(self):
        return self.users.list_all()

    def get(self, usuario_id):
        usuario = self.users.get(usuario_id)
        if not usuario:
            raise NotFoundError("Usuário não encontrado")
        return usuario

    def create(self, dados):
        if not dados:
            raise ValidationError("Dados inválidos")
        nome, email, senha = dados.get("nome", ""), dados.get("email", ""), dados.get("senha", "")
        if not nome or not email or not senha:
            raise ValidationError("Nome, email e senha são obrigatórios")
        if not all(isinstance(v, str) for v in (nome, email, senha)):
            raise ValidationError("Dados inválidos")
        usuario_id = self.users.create(nome, email, hash_password(senha), USER_TYPE_CUSTOMER)
        log.info("Usuário criado id=%s", usuario_id)
        return usuario_id

    def login(self, dados):
        if not dados:
            raise ValidationError("Dados inválidos")
        email, senha = dados.get("email", ""), dados.get("senha", "")
        if not email or not senha:
            raise ValidationError("Email e senha são obrigatórios")
        if not isinstance(email, str) or not isinstance(senha, str):
            raise ValidationError("Dados inválidos")

        for row in self.users.find_by_email(email):
            ok, needs_upgrade = verify_password(row["senha"], senha)
            if ok:
                if needs_upgrade:
                    self.users.update_password_hash(row["id"], hash_password(senha))
                log.info("Login bem-sucedido id=%s", row["id"])
                return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}
        log.info("Login falhou")
        raise UnauthorizedError("Email ou senha inválidos", {"sucesso": False})
