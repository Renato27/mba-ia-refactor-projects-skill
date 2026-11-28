API_VERSION = "1.0.0"

DEFAULT_ENVIRONMENT = "development"
PRODUCTION_ENVIRONMENTS = ("production", "producao")
ADMIN_TOKEN_HEADER = "X-Admin-Token"

PRODUCT_CATEGORIES = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]
DEFAULT_CATEGORY = "geral"
PRODUCT_NAME_MIN = 2
PRODUCT_NAME_MAX = 200
UNKNOWN_PRODUCT_NAME = "Desconhecido"

ORDER_STATUSES = ["pendente", "aprovado", "enviado", "entregue", "cancelado"]
ORDER_STATUS_PENDING = "pendente"
ORDER_STATUS_APPROVED = "aprovado"
ORDER_STATUS_CANCELED = "cancelado"

USER_TYPE_CUSTOMER = "cliente"
USER_TYPE_ADMIN = "admin"

DEFAULT_PAGE_SIZE = 100
MAX_PAGE_SIZE = 500
DEFAULT_TOKEN_TTL_SECONDS = 86400

# (revenue threshold, discount rate), highest first
SALES_DISCOUNT_TIERS = [(10000, 0.1), (5000, 0.05), (1000, 0.02)]
