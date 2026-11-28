from errors import ForbiddenError


def ensure_owner_or_admin(current_user, owner_id):
    if not current_user["is_admin"] and str(current_user["id"]) != str(owner_id):
        raise ForbiddenError("Acesso negado a recursos de outro usuário")
