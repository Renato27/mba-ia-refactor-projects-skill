import sqlite3

from errors import DatabaseError

TABLES = ("produtos", "usuarios", "pedidos")
RESET_ORDER = ("itens_pedido", "pedidos", "produtos", "usuarios")  # children first


class SystemModel:
    def __init__(self, get_db):
        self._db = get_db

    def counts(self):
        db = self._db()
        try:
            return {tabela: db.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0] for tabela in TABLES}
        except sqlite3.Error as exc:
            raise DatabaseError("Falha ao consultar o banco") from exc

    def reset(self):
        db = self._db()
        with db:
            for tabela in RESET_ORDER:
                db.execute(f"DELETE FROM {tabela}")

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
