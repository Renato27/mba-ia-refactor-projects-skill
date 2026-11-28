from constants import ORDER_STATUSES
from errors import ValidationError
from validators.common import require_body


def validate_order(dados):
    require_body(dados)
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not isinstance(usuario_id, int) or isinstance(usuario_id, bool):
        raise ValidationError("Usuario ID inválido")
    if not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise ValidationError("Itens inválidos")
    for item in itens:
        if (not isinstance(item, dict) or not isinstance(item.get("produto_id"), int)
                or isinstance(item.get("produto_id"), bool)
                or not isinstance(item.get("quantidade"), int) or isinstance(item["quantidade"], bool)
                or item["quantidade"] <= 0):
            raise ValidationError("Itens inválidos")
    return usuario_id, itens


def validate_status(dados):
    require_body(dados)
    novo_status = dados.get("status", "")
    if novo_status not in ORDER_STATUSES:
        raise ValidationError("Status inválido")
    return novo_status
