import math

from constants import (DEFAULT_CATEGORY, PRODUCT_CATEGORIES, PRODUCT_DESCRIPTION_MAX, PRODUCT_NAME_MAX,
                       PRODUCT_NAME_MIN)
from errors import ValidationError
from validators.common import is_int, is_number, require_body


def validate_product(dados):
    """Return the cleaned product fields (same rules for create and update)."""
    # same message the original gave for a JSON array
    require_body(dados, not_object_message="Nome é obrigatório")
    for campo, msg in (("nome", "Nome é obrigatório"), ("preco", "Preço é obrigatório"),
                       ("estoque", "Estoque é obrigatório")):
        if campo not in dados:
            raise ValidationError(msg)

    nome, preco, estoque = dados["nome"], dados["preco"], dados["estoque"]
    categoria = dados.get("categoria", DEFAULT_CATEGORY)
    descricao = dados.get("descricao", "")
    if not isinstance(nome, str):
        raise ValidationError("Nome inválido")
    if descricao is not None and not isinstance(descricao, str):
        raise ValidationError("Descrição inválida")
    if not is_number(preco):
        raise ValidationError("Preço inválido")
    if not is_int(estoque):
        raise ValidationError("Estoque inválido")
    if preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if len(nome.strip()) < PRODUCT_NAME_MIN:
        raise ValidationError("Nome muito curto")
    if len(nome) > PRODUCT_NAME_MAX:
        raise ValidationError("Nome muito longo")
    if descricao and len(descricao) > PRODUCT_DESCRIPTION_MAX:
        raise ValidationError("Descrição muito longa")
    if categoria not in PRODUCT_CATEGORIES:
        raise ValidationError("Categoria inválida. Válidas: " + str(PRODUCT_CATEGORIES))
    return {"nome": nome, "descricao": descricao, "preco": preco,
            "estoque": estoque, "categoria": categoria}


def parse_price_filter(value):
    if not value:
        return value
    try:
        number = float(value)
    except ValueError:
        raise ValidationError("Filtro de preço inválido")
    if not math.isfinite(number):
        raise ValidationError("Filtro de preço inválido")
    return number
