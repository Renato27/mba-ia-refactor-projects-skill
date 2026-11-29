from constants import PRODUCT_ACTIVE, PRODUCT_INACTIVE

ACTIVE = f"COALESCE(ativo, {PRODUCT_ACTIVE}) = {PRODUCT_ACTIVE}"


class ProductModel:
    def __init__(self, get_db):
        self._db = get_db

    def list_all(self, limit, offset):
        rows = self._db().execute(
            f"SELECT * FROM produtos WHERE {ACTIVE} ORDER BY id LIMIT ? OFFSET ?", (limit, offset))
        return [dict(r) for r in rows]

    def get(self, produto_id):
        row = self._db().execute(
            f"SELECT * FROM produtos WHERE id = ? AND {ACTIVE}", (produto_id,)).fetchone()
        return dict(row) if row else None

    def create(self, nome, descricao, preco, estoque, categoria):
        db = self._db()
        with db:
            cur = db.execute(
                "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
                (nome, descricao, preco, estoque, categoria),
            )
        return cur.lastrowid

    def update(self, produto_id, nome, descricao, preco, estoque, categoria):
        db = self._db()
        with db:
            db.execute(
                "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
                (nome, descricao, preco, estoque, categoria, produto_id),
            )

    def delete(self, produto_id):
        """Hard delete; a product that appears in order items is deactivated so order history stays intact."""
        db = self._db()
        db.execute("BEGIN IMMEDIATE")  # check and write under one write lock
        with db:
            referenced = db.execute(
                "SELECT 1 FROM itens_pedido WHERE produto_id = ? LIMIT 1", (produto_id,)).fetchone()
            if referenced:
                db.execute("UPDATE produtos SET ativo = ? WHERE id = ?", (PRODUCT_INACTIVE, produto_id))
            else:
                db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))

    def search(self, termo, categoria, preco_min, preco_max, limit, offset):
        clauses, params = [ACTIVE], []
        if termo:
            clauses.append("(nome LIKE ? OR descricao LIKE ?)")
            params += [f"%{termo}%", f"%{termo}%"]
        if categoria:
            clauses.append("categoria = ?")
            params.append(categoria)
        if preco_min:
            clauses.append("preco >= ?")
            params.append(preco_min)
        if preco_max:
            clauses.append("preco <= ?")
            params.append(preco_max)
        sql = "SELECT * FROM produtos WHERE " + " AND ".join(clauses) + " ORDER BY id LIMIT ? OFFSET ?"
        return [dict(r) for r in self._db().execute(sql, params + [limit, offset])]
