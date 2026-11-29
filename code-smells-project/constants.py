API_VERSION = "1.0.0"

DEFAULT_ENVIRONMENT = "development"
PRODUCTION_ENVIRONMENTS = ("production", "producao")
ADMIN_TOKEN_HEADER = "X-Admin-Token"

PRODUCT_CATEGORIES = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]
# extra keys of the error envelope for failures that always carried "sucesso": false
FAILED = {"sucesso": False}
DEFAULT_CATEGORY = "geral"
PRODUCT_NAME_MIN = 2
PRODUCT_NAME_MAX = 200
PRODUCT_DESCRIPTION_MAX = 2000
UNKNOWN_PRODUCT_NAME = "Desconhecido"
PRODUCT_ACTIVE = 1
PRODUCT_INACTIVE = 0

ORDER_STATUSES = ["pendente", "aprovado", "enviado", "entregue", "cancelado"]
ORDER_STATUS_PENDING = "pendente"
ORDER_STATUS_APPROVED = "aprovado"
ORDER_STATUS_CANCELED = "cancelado"

USER_TYPE_CUSTOMER = "cliente"
USER_TYPE_ADMIN = "admin"

# (nome, email, tipo, env var da senha, senha demo). The demo password is used only outside production.
SEED_USERS = [
    ("Admin", "admin@loja.com", USER_TYPE_ADMIN, "SEED_ADMIN_PASSWORD", "admin123"),
    ("João Silva", "joao@email.com", USER_TYPE_CUSTOMER, "SEED_JOAO_PASSWORD", "123456"),
    ("Maria Santos", "maria@email.com", USER_TYPE_CUSTOMER, "SEED_MARIA_PASSWORD", "senha123"),
]

DEFAULT_PORT = 5000
DEFAULT_HOST = "127.0.0.1"
DEFAULT_DATABASE_PATH = "loja.db"
MAX_REQUEST_BYTES = 1024 * 1024
MONEY_DECIMALS = 2
SECRET_KEY_BYTES = 32
SQLITE_INT_MAX = 2**63 - 1

USER_NAME_MAX = 200
USER_EMAIL_MAX = 254
USER_PASSWORD_MAX = 128
ORDER_ITEMS_MAX = 100
ORDER_ITEM_QUANTITY_MAX = 1_000_000

DEFAULT_PAGE_SIZE = 100
MAX_PAGE_SIZE = 500
DEFAULT_TOKEN_TTL_SECONDS = 86400

# (revenue threshold, discount rate), highest first
SALES_DISCOUNT_TIERS = [(10000, 0.1), (5000, 0.05), (1000, 0.02)]
