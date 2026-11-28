from constants import DEFAULT_CATEGORY, PRODUCT_CATEGORIES, PRODUCT_NAME_MAX, PRODUCT_NAME_MIN
from errors import ValidationError
from validators.common import is_number


def validate_product(dados, creating):
    """Return the cleaned product fields. Name/category rules apply on create only (as in the original)."""
    if not dados:
        raise ValidationError("Dados inválidos")
    if not isinstance(dados, dict):
        raise ValidationError("Nome é obrigatório")  # same message the original gave for a JSON array
    for campo, msg in (("nome", "Nome é obrigatório"), ("preco", "Preço é obrigatório"),
                       ("estoque", "Estoque é obrigatório")):
        if campo not in dados:
            raise ValidationError(msg)

    nome, preco, estoque = dados["nome"], dados["preco"], dados["estoque"]
    categoria = dados.get("categoria", DEFAULT_CATEGORY)
    if not isinstance(nome, str):
        raise ValidationError("Nome inválido")
    if not is_number(preco):
        raise ValidationError("Preço inválido")
    if not isinstance(estoque, int) or isinstance(estoque, bool):
        raise ValidationError("Estoque inválido")
    if preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if creating:
        if len(nome) < PRODUCT_NAME_MIN:
            raise ValidationError("Nome muito curto")
        if len(nome) > PRODUCT_NAME_MAX:
            raise ValidationError("Nome muito longo")
        if categoria not in PRODUCT_CATEGORIES:
            raise ValidationError("Categoria inválida. Válidas: " + str(PRODUCT_CATEGORIES))
    return {"nome": nome, "descricao": dados.get("descricao", ""), "preco": preco,
            "estoque": estoque, "categoria": categoria}


def parse_price_filter(value):
    if not value:
        return value
    try:
        return float(value)
    except ValueError:
        raise ValidationError("Filtro de preço inválido")
