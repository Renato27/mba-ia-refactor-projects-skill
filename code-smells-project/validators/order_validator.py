from errors import ValidationError
from validators.common import is_number


def validate_order(dados):
    if not dados:
        raise ValidationError("Dados inválidos")
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not itens or len(itens) == 0:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise ValidationError("Itens inválidos")
    for item in itens:
        if (not isinstance(item, dict) or not isinstance(item.get("produto_id"), int)
                or isinstance(item.get("produto_id"), bool)
                or not is_number(item.get("quantidade")) or item["quantidade"] < 0):
            raise ValidationError("Itens inválidos")
    return usuario_id, itens
