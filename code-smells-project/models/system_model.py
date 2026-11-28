class SystemModel:
    def __init__(self, get_db):
        self._db = get_db

    def counts(self):
        db = self._db()
        db.execute("SELECT 1")
        return {
            tabela: db.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]
            for tabela in ("produtos", "usuarios", "pedidos")  # fixed names, never user input
        }

    def reset(self):
        db = self._db()
        with db:
            for tabela in ("itens_pedido", "pedidos", "produtos", "usuarios"):
                db.execute(f"DELETE FROM {tabela}")

    def run_query(self, sql):
        """Admin-only. Returns rows for SELECT, otherwise None after commit."""
        db = self._db()
        cur = db.execute(sql)
        if sql.strip().upper().startswith("SELECT"):
            return [dict(r) for r in cur.fetchall()]
        db.commit()
        return None
