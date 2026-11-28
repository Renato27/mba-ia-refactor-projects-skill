from constants import ORDER_ITEM_QUANTITY_MAX, ORDER_ITEMS_MAX, ORDER_STATUSES
from errors import ValidationError
from validators.common import is_id, is_int, require_body


def validate_order(dados):
    require_body(dados)
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not is_id(usuario_id):
        raise ValidationError("Usuario ID inválido")
    if not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise ValidationError("Itens inválidos")
    if len(itens) > ORDER_ITEMS_MAX:
        raise ValidationError("Itens demais no pedido")
    for item in itens:
        if (not isinstance(item, dict) or not is_id(item.get("produto_id"))
                or not is_int(item.get("quantidade"))
                or not 0 < item["quantidade"] <= ORDER_ITEM_QUANTITY_MAX):
            raise ValidationError("Itens inválidos")
    return usuario_id, itens


def validate_status(dados):
    require_body(dados)
    novo_status = dados.get("status", "")
    if novo_status not in ORDER_STATUSES:
        raise ValidationError("Status inválido")
    return novo_status
