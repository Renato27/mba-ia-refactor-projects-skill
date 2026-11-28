from constants import USER_TYPE_ADMIN, USER_TYPE_CUSTOMER
from utils.security import hash_password

SEED_PRODUCTS = [
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
    ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
    ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
    ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
    ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
    ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
    ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
    ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
    ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
    ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
]

# (nome, email, tipo); passwords come from Settings.seed_passwords keyed by email
SEED_USERS = [
    ("Admin", "admin@loja.com", USER_TYPE_ADMIN),
    ("João Silva", "joao@email.com", USER_TYPE_CUSTOMER),
    ("Maria Santos", "maria@email.com", USER_TYPE_CUSTOMER),
]


def seed(db, passwords):
    with db:
        db.executemany(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            SEED_PRODUCTS,
        )
        db.executemany(
            "INSERT INTO usuarios (nome, email, senha, tipo)"
            " SELECT ?, ?, ?, ? WHERE NOT EXISTS (SELECT 1 FROM usuarios WHERE email = ?)",
            [(nome, email, hash_password(passwords[email]), tipo, email)
             for nome, email, tipo in SEED_USERS if email in passwords],
        )
