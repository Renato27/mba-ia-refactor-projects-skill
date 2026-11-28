class ProductModel:
    def __init__(self, get_db):
        self._db = get_db

    def list_all(self):
        return [dict(r) for r in self._db().execute("SELECT * FROM produtos")]

    def get(self, produto_id):
        row = self._db().execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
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
        db = self._db()
        with db:
            db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))

    def search(self, termo, categoria=None, preco_min=None, preco_max=None):
        clauses, params = [], []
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
        sql = "SELECT * FROM produtos" + (" WHERE " + " AND ".join(clauses) if clauses else "")
        return [dict(r) for r in self._db().execute(sql, params)]
