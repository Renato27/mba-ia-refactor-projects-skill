import sqlite3

from errors import DatabaseError, HealthCheckError

COUNT_QUERIES = {
    "produtos": "SELECT COUNT(*) FROM produtos",
    "usuarios": "SELECT COUNT(*) FROM usuarios",
    "pedidos": "SELECT COUNT(*) FROM pedidos",
}
# children first
RESET_QUERIES = (
    "DELETE FROM itens_pedido",
    "DELETE FROM pedidos",
    "DELETE FROM produtos",
    "DELETE FROM usuarios",
)


class SystemModel:
    def __init__(self, get_db):
        self._db = get_db

    def counts(self):
        db = self._db()
        try:
            return {tabela: db.execute(sql).fetchone()[0] for tabela, sql in COUNT_QUERIES.items()}
        except sqlite3.Error as exc:
            raise HealthCheckError("Falha ao consultar o banco") from exc

    def reset(self):
        db = self._db()
        with db:
            for sql in RESET_QUERIES:
                db.execute(sql)

    def run_query(self, sql):
        """Admin-only. Returns rows for SELECT, otherwise None after commit."""
        db = self._db()
        try:
            cur = db.execute(sql)
            if sql.strip().upper().startswith("SELECT"):
                return [dict(r) for r in cur.fetchall()]
            db.commit()
            return None
        except sqlite3.Error as exc:
            raise DatabaseError("Erro ao executar a query") from exc
