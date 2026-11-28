API_VERSION = "1.0.0"

PRODUCT_CATEGORIES = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]
DEFAULT_CATEGORY = "geral"
PRODUCT_NAME_MIN = 2
PRODUCT_NAME_MAX = 200

ORDER_STATUSES = ["pendente", "aprovado", "enviado", "entregue", "cancelado"]
ORDER_STATUS_PENDING = "pendente"
ORDER_STATUS_APPROVED = "aprovado"
ORDER_STATUS_CANCELED = "cancelado"

USER_TYPE_CUSTOMER = "cliente"

# (revenue threshold, discount rate), highest first
SALES_DISCOUNT_TIERS = [(10000, 0.1), (5000, 0.05), (1000, 0.02)]
