from errors import ValidationError


def validate_query(dados):
    sql = dados.get("sql", "") if isinstance(dados, dict) else ""
    if not sql:
        raise ValidationError("Query não informada")
    if not isinstance(sql, str):
        raise ValidationError("Query inválida")
    return sql
